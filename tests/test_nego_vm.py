"""Run the assembled negotiation instructions against sparse, keyed rows."""
from copy import deepcopy
from datetime import datetime
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'nego-mod'))
sys.path.insert(0, str(ROOT / 'tests'))
import build_nego_mod as nego
import vm_asm as asm
from test_challenge_vm import MockVM, CHK_PATH, load_mock_db


class NegoVM(MockVM):
    tables = {0xAFF: 'offers', 0x9FF: 'contracts', 0xBFF: 'riders', 0xDDFF: 'interest'}

    def __init__(self, ctx, blocks):
        db = load_mock_db(None)
        db.update({name: {'idcol': 'id', 'rows': []} for name in self.tables.values()})
        db['GAM_procyclist_data']['idcol'] = None  # MockVM allocates one-based record IDs
        super().__init__(b'', 0, db, ctx.info)
        self.ctx = ctx
        self.blocks = blocks
        self.offers = self._rows('offers')
        self.rider = {'id': 23, 0xB04: 6, 0xB05: 0, 0xB8C: 0,
                      **{col: 82 for col in nego.CY_POWER_COLS}}
        self._rows('riders').append(self.rider)
        self._rows('GAM_user').append({'IDuser': 1, 'fkIDteam_duplicate': 6})
        self._rows('DYN_team').extend({'IDteam': t, 'value_i_budget': 10_000_000}
                                      for t in (6, 17))
        self.next_key = 251
        self.failed_add = {}
        self.failed_count = False
        self.sign_next_year = False
        self.signed = []
        self.posts = []
        self.scanned = []

    def execute(self, code, stop_at):
        self.code = code
        self.run(max_steps=100_000, stop_at=stop_at)
        assert not self.stack, 'non-empty stack at negotiation exit'

    def emit(self, fn, *args, **kwargs):
        a = asm.Asm()
        fn(a, self.ctx, *args, **kwargs)
        a.jmp(nego.EPILOGUE_COMBO)
        self.execute(a.finish(0), nego.EPILOGUE_COMBO)

    def act(self, action):
        self.frames[:2] = [action, nego.MAGIC_PARAM]
        self.execute(self.blocks['combo'], nego.EPILOGUE_COMBO)

    def start(self):
        self.frames[2] = [self.rider['id']]
        self.execute(self.blocks['start'], nego.EPILOGUE_ONCLICK)

    def click(self, answer):
        self.frames[0] = answer
        self.posts.clear()
        self.execute(self.blocks['dial'], nego.EPILOGUE_DIAL)
        if self.posts:
            (post,) = self.posts
            assert post[1] == self.info.get_string(asm.STR_COMBO_RETURN)
            assert post[3] == nego.MAGIC_PARAM
            self.act(post[2])

    def set(self, **values):
        for name, value in values.items():
            self.env[self.info.get_string(self.ctx.k[name])] = str(value)

    def get(self, name):
        return int(self.env[self.info.get_string(self.ctx.k[name])])

    def _icall(self, target, args):
        if target == asm.ICALL_GET_CURRENT_DIALBOX and not args:
            return 'box'
        if target == asm.ICALL_ROLE_NAME and len(args) == 1:
            return f'role {args[0]}'
        return super()._icall(target, args)

    def sign_contract(self, offer):
        # Leave wage and role to the emitted code in both native signing modes.
        start = self.year + int(self.sign_next_year)
        self._rows('contracts').append({
            'id': 703, 0x901: offer[0xA01], 0x902: offer[0xA02],
            0x907: int(not self.sign_next_year), 0x90D: start, 0x90E: start + offer[0xA05] - 1,
        })
        if self.sign_next_year:
            self.rider[0xB8C] = 703
        else:
            self.rider.update({0xB05: 703, 0xB04: offer[0xA02], 0xB8C: 0})

    def _ext(self, ext, a):
        if ext == asm.EXT_JOIN:
            # Keep independent join handles for nested news-tag expressions.
            table = self.tables.get(a[1] | 0xFF)
            if table or a[1] == nego.COL_TEAM_NAME:
                return (table or 'DYN_team', a[1])
            super()._ext(ext, a)
            return (self.join_table, self.join_col)
        if ext in (nego.EXT_JOIN_GET_NUM_ROWS, asm.EXT_JOIN_GET_ROW, asm.EXT_JOIN_I_FIND,
                   asm.EXT_JOIN_I_GET, asm.EXT_JOIN_SZ_GET, asm.EXT_JOIN_I_SET, asm.EXT_JOIN_SZ_SET):
            self.join_table, self.join_col = a[0]
        if ext == asm.EXT_JOIN_I_FIND:
            assert self.join_table != 'offers', 'single-column search for a draft'
        if ext == nego.EXT_JOIN_GET_NUM_ROWS:
            assert len(a) == 1 and self.join_col == 0xAFF
            if self.failed_count:
                return -1
        if ext == asm.EXT_JOIN_GET_ROW:
            assert a[2:] == [0, 1] and self.join_col == 0xAFF
            assert 0 <= a[1] < len(self.offers)
            self.scanned.append(a[1])
            return self._rowid('offers', a[1])
        if ext == asm.EXT_DB_ADD_ROW and a[1] in self.failed_add:
            return self.failed_add[a[1]]
        if ext == asm.EXT_DB_ADD_ROW and a[1] == 0xAFF:
            assert a[2] == 1
            key = self.next_key
            self.offers.append({'id': key})
            self.next_key += 11
            return key
        if ext == asm.EXT_DB_IS_KEY:
            return int(any(r['id'] == a[2] for r in self._rows(self.tables[a[1]])))
        if ext == asm.EXT_DB_DELETE_ROW:
            assert a[2] == 1
            rows = self._rows(self.tables[a[1]])
            rows.remove(next(r for r in rows if r['id'] == a[3]))
            return 1
        if ext == asm.EXT_DB_DELETE_NOW:
            assert a[1] in (0xAFF, 0x9FF)
            return 1
        if ext in (asm.EXT_JOIN_I_GET, asm.EXT_JOIN_I_SET, asm.EXT_JOIN_SZ_SET):
            assert a[1] == 1 and a[2] > 0
            if self.join_table in self.tables.values():
                assert any(r['id'] == a[2] for r in self._rows(self.join_table))
        if ext == asm.EXT_JOIN_SZ_GET:
            return f'name {a[2]}'
        if ext == nego.EXT_SIGN_CONTRACT:
            (key,) = a
            offer = next(r for r in self.offers if r['id'] == key)
            self.signed.append(offer.copy())
            self.sign_contract(offer)
            return 0
        if ext == nego.EXT_DATE_DIFF_DAY:
            current, previous, flag = a
            assert flag == 0
            return (datetime.strptime(str(current), '%Y%m%d') -
                    datetime.strptime(str(previous), '%Y%m%d')).days
        if ext in (nego.EXT_GET_DIFFICULTY, nego.EXT_GET_WAGE_DEMAND, nego.EXT_GET_PATIENCE_COUNT):
            return 0
        if ext == asm.EXT_LOCALIZE:
            return str(a[0])
        if ext == asm.EXT_GET_THIS:
            return 'page'
        if ext == asm.EXT_GUI_POST:
            self.posts.append(a)
            return 1
        return super()._ext(ext, a)


@unittest.skipUnless(CHK_PATH.exists(), 'local original Chk required')
class TestNegoVM(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx = nego.make_context(asm.ChkInfo(CHK_PATH.read_bytes()))
        cls.blocks = {name: block.finish(0) for name, block in nego.build_full_blocks(cls.ctx).items()}

    def setUp(self):
        self.vm = NegoVM(self.ctx, self.blocks)
        self.vm.set(K_RIDER=23, K_TEAM=6, K_TOFF=340000, K_YEARS=3, K_ROLE=2, K_PAT=40)

    def test_environment_slots_distinct_from_literals(self):
        ctx = self.ctx
        self.assertEqual(ctx.k['K_ROWS'], ctx.info.clean_env_pool(71)[66])
        slots = [*ctx.k.values(), ctx.space_sid, ctx.bonus_const_sid]
        self.assertEqual(len(slots), len({ctx.info.get_string(s).casefold() for s in slots}))

    def test_parallel_drafts_skip_native_and_other_rider(self):
        vm = self.vm
        protected = [{'id': i + 40, 0xA01: 23, 0xA02: 6, 0xA03: i} for i in range(4, 9)]
        protected.append({'id': 88, 0xA01: 72, 0xA02: 6, 0xA03: 9})
        vm.offers.extend(r.copy() for r in protected)
        vm.emit(nego.emit_draft_save, 'K_TOFF')
        self.assertEqual(vm.scanned, list(range(len(protected))))
        team_a = vm.offers[-1].copy()
        vm.set(K_TEAM=17, K_TOFF=270000, K_YEARS=1, K_ROLE=3, K_PAT=25)
        vm.emit(nego.emit_draft_save, 'K_TOFF')
        vm.set(K_TOFF=280000)
        vm.emit(nego.emit_draft_save, 'K_TOFF')
        self.assertEqual(len(vm.offers), len(protected) + 2)
        self.assertEqual(vm.offers[-1][0xA04], 280000)
        vm.set(K_TEAM=6)
        vm.emit(nego.emit_draft_find_valid)
        self.assertEqual(vm.get('K_TMP2'), team_a['id'])
        self.assertEqual(vm.offers[-2], team_a)
        vm.set(K_TEAM=17)
        vm.emit(nego.emit_draft_delete)
        self.assertEqual(vm.offers, protected + [team_a])
        vm.emit(nego.emit_draft_find_valid)
        self.assertEqual(vm.get('K_TMP2'), 0)

    def test_select_before_resume_and_switch_teams_after_reload(self):
        vm = self.vm
        vm._rows('interest').append({'id': 36, 0xDD01: 17, 0xDD04: 150})
        vm.emit(nego.emit_draft_save, 'K_TOFF')
        team_a = vm.offers[0].copy()
        vm.start()
        self.assertEqual((vm.get('K_STEP'), vm.get('K_TEAM')), (1, 6))
        vm.click(2)  # next team
        self.assertEqual((vm.get('K_STEP'), vm.get('K_TEAM')), (1, 17))
        self.assertEqual(vm.scanned, [])
        vm.click(1)
        self.assertEqual(vm.get('K_STEP'), 2)
        vm.click(1)  # accept role 4
        vm.click(4)  # one year
        vm.click(1)
        self.assertEqual(vm.get('K_STEP'), 4)
        vm.click(4)  # lower ask, improve team bid
        team_b = vm.offers[1].copy()
        self.assertEqual((team_b[0xA02], team_b[0xA05], team_b[0xA08]), (17, 1, 4))
        self.assertEqual(vm.offers[0], team_a)
        vm.click(8)  # cancel without discarding either draft
        self.assertEqual(vm.get('K_STEP'), 0)
        vm.execute(self.blocks['on_load'], nego.BODY_LOAD_CONTINUE)
        for team in (team_b, team_a):
            vm.start()
            self.assertEqual(vm.get('K_STEP'), 1)
            if team is team_b:
                vm.click(2)
            vm.click(1)
            self.assertEqual(vm.get('K_STEP'), 4)
            for env, col in [('K_TEAM', 0xA02), ('K_ROLE', 0xA08), ('K_YEARS', 0xA05),
                             ('K_PAT', 0xA0C), ('K_TOFF', 0xA04)]:
                self.assertEqual(vm.get(env), team[col], env)
            self.assertEqual(vm.get('K_OFF'), team['id'])
            vm.click(8)
        self.assertEqual(vm.offers, [team_a, team_b])

    def test_salary_agreement_saves_displayed_bid_and_resume_keeps_it(self):
        vm = self.vm
        vm.set(K_VAL=340000, K_PASK=350000)
        vm.act(nego.ACT_SAL_LOWER)
        self.assertEqual(vm.get('K_TOFF'), 320000)
        self.assertEqual(vm.offers[0][0xA04], 320000)
        # A lower valuation on re-entry must not truncate the previous team bid.
        vm.set(K_CAND=0, K_TID0=6, K_TIN0=95, K_POW=340)
        vm.act(nego.ACT_TEAM_OK)
        self.assertEqual(vm.get('K_TOFF'), 320000)
        self.assertGreaterEqual(vm.get('K_PASK'), vm.get('K_TOFF'))

    def test_native_patience_cap_never_raises_patience(self):
        vm = self.vm
        vm.set(K_INT=120, K_DIFF=1)  # base 70 - 5
        for tries, expected in ((-1, 65), (0, 65), (1, 20), (2, 40), (5, 65)):
            with self.subTest(tries=tries):
                vm.set(K_PCAP=tries)
                vm.emit(nego.emit_init_negotiation)
                self.assertEqual(vm.get('K_PAT'), expected)

    def test_role_thresholds_include_equality(self):
        vm = self.vm
        for role, threshold in enumerate((435, 420, 405, 380, 340, 0, 0)):
            with self.subTest(role=role):
                vm.set(K_ROLE=role, K_POW=threshold)
                vm.act(nego.ACT_ROLE_OK)
                self.assertEqual(vm.get('K_STEP'), 3)
                if threshold:
                    vm.set(K_POW=threshold - 1)
                    vm.act(nego.ACT_ROLE_OK)
                    self.assertEqual(vm.get('K_STEP'), 20)

    def test_collapse_without_interest_row_still_cools_only_selected_team(self):
        vm = self.vm
        vm.emit(nego.emit_draft_save, 'K_TOFF')
        team_a = vm.offers[0].copy()
        vm.set(K_TEAM=17, K_PAT=15, K_VAL=360000, K_PASK=400000, K_INT=95)
        vm.emit(nego.emit_draft_save, 'K_TOFF')
        vm.act(nego.ACT_SAL_RAISE)
        self.assertEqual(vm.offers, [team_a])
        self.assertEqual((vm.get('K_REJT'), vm.get('K_REJD')), (17, 20260101))
        vm.set(K_TID0=17, K_TID1=6, K_CAND=0, K_NCAND=2)
        vm.act(nego.ACT_TEAM_OK)
        self.assertEqual((vm.get('K_STEP'), vm.get('K_CDAY')), (21, 30))
        vm.click(1)
        vm.click(2)
        vm.click(1)
        self.assertEqual((vm.get('K_STEP'), vm.get('K_TEAM')), (4, 6))

    def test_sign_reserves_exact_draft_before_replacing_contracts(self):
        vm = self.vm
        vm.offers.append({'id': 29, 0xA01: 23, 0xA02: 17, 0xA03: 4})
        vm.emit(nego.emit_draft_save, 'K_TOFF')
        protected = deepcopy(vm.offers)
        vm.set(K_TEAM=17, K_YEARS=2, K_ROLE=3, K_PAT=25)
        vm.emit(nego.emit_draft_save, 'K_TOFF')
        signing = vm.offers[-1].copy()
        vm.rider.update({0xB05: 48, 0xB8C: 95})
        old = {'id': 48, 0x901: 23, 0x902: 6, 0x907: 1, 0x90E: 2028}
        vm._rows('contracts').extend([old, {'id': 95, 0x901: 23}])
        vm.set(K_OFF=29, K_SAL=305000, K_BON=20000)
        vm.act(nego.ACT_BON_SIGN)
        self.assertEqual(vm.signed, [signing | {0xA03: 4, 0xA04: 305000}])
        self.assertEqual(vm.offers, protected)
        self.assertEqual([r['id'] for r in vm._rows('contracts')], [48, 703])
        self.assertEqual((old[0x907], old[0x90E]), (0, 2026))
        new = vm._rows('contracts')[-1]
        self.assertEqual((new[0x902], new[0x904], new[0x90C]), (17, 305000, 3))
        self.assertEqual(vm._rows('GAM_user')[0]['fkIDteam_duplicate'], 17)
        self.assertEqual([r['value_i_budget'] for r in vm._rows('DYN_team')],
                         [10_000_000, 9_980_000])
        self.assertEqual(vm.get('K_OFF'), 0)

    def test_next_year_sign_completes_settlement_and_notification(self):
        vm = self.vm
        vm.year, vm.month = 2028, 9
        vm.sign_next_year = True
        vm.rider[0xB05] = 48
        old = {'id': 48, 0x901: 23, 0x902: 6, 0x907: 1, 0x90E: 2028,
               0x904: 140000, 0x90C: 4}
        vm._rows('contracts').append(old)
        vm.emit(nego.emit_draft_save, 'K_TOFF')  # separate team 6 draft
        vm.offers.append({'id': 29, 0xA01: 23, 0xA02: 17, 0xA03: 4})
        protected = deepcopy(vm.offers)
        vm.set(K_TEAM=17, K_SAL=305000, K_BON=20000, K_ROLE=3, K_YEARS=3)
        vm.emit(nego.emit_draft_save, 'K_TOFF')
        reserved = vm.get('K_OFF')
        vm.act(nego.ACT_BON_SIGN)

        self.assertEqual((vm.rider[0xB05], vm.rider[0xB8C]), (48, 703))
        self.assertEqual(vm.get('K_CKEY'), 703)
        self.assertEqual(vm._rows('GAM_user')[0]['fkIDteam_duplicate'], 6)
        self.assertEqual((old[0x904], old[0x90C]), (140000, 4))
        new = vm._rows('contracts')[-1]
        self.assertEqual((new[0x90D], new[0x90E], new[0x907]), (2029, 2031, 0))
        self.assertEqual((new[0x902], new[0x904], new[0x90C]), (17, 305000, 3))
        self.assertEqual([(r['id'], r[0xA03]) for r in vm.signed], [(reserved, 4)])
        self.assertEqual(vm.offers, protected)
        self.assertEqual(vm.get('K_OFF'), 0)
        self.assertEqual([r['value_i_budget'] for r in vm._rows('DYN_team')],
                         [10_000_000, 9_980_000])
        self.assertEqual(vm._rows('GAM_procyclist_data'), [
            {'CONSTANT': vm.info.get_string(self.ctx.bonus_const_sid), 'value': 20000}])
        self.assertEqual([r['gene_strID_formatedObject'] for r in vm._rows('DYN_news')], [4699])
        self.assertEqual([p[4] for p in vm.posts if p[0] == 'box'], [1])

    def test_same_team_renewal_prefers_new_next_contract_over_active_current(self):
        vm = self.vm
        vm.set(K_SAL=305000, K_BON=20000)
        old = {'id': 48, 0x901: 23, 0x902: 6, 0x907: 1, 0x904: 140000}
        vm.rider[0xB05] = 48
        vm._rows('contracts').append(old)
        vm.sign_next_year = True

        def renew(offer):
            NegoVM.sign_contract(vm, offer)
            old[0x907] = 1  # both rows match, current contract remains active

        vm.sign_contract = renew
        vm.act(nego.ACT_BON_SIGN)
        self.assertEqual(vm.get('K_CKEY'), 703)
        self.assertEqual(old[0x904], 140000)
        self.assertEqual(vm._rows('contracts')[-1][0x904], 305000)
        self.assertEqual(vm.offers, [])

    def test_sign_ignores_unrelated_next_contract_and_uses_current(self):
        vm = self.vm
        vm.set(K_SAL=305000, K_BON=20000)
        other = {'id': 92, 0x901: 23, 0x902: 17, 0x907: 0}
        vm._rows('contracts').append(other.copy())

        def sign_now(offer):
            NegoVM.sign_contract(vm, offer)
            vm.rider[0xB8C] = 92

        vm.sign_contract = sign_now
        vm.act(nego.ACT_BON_SIGN)
        self.assertEqual(vm.get('K_CKEY'), 703)
        self.assertEqual(vm._rows('contracts')[0], other)
        self.assertEqual(vm._rows('contracts')[-1][0x904], 305000)
        self.assertEqual(vm.offers, [])

    def test_sign_both_contracts_wrong_team_stops_before_settlement(self):
        vm = self.vm
        vm.set(K_TEAM=17, K_SAL=305000, K_BON=20000)
        contracts = [{'id': 51, 0x901: 23, 0x902: 6, 0x907: 1},
                     {'id': 92, 0x901: 23, 0x902: 8, 0x907: 0}]
        vm._rows('contracts').extend(deepcopy(contracts))
        vm.sign_contract = lambda offer: vm.rider.update({0xB05: 51, 0xB8C: 92})
        vm.act(nego.ACT_BON_SIGN)
        self.assertEqual(len(vm.signed), 1)
        self.assertEqual(vm._rows('contracts'), contracts)
        self.assertEqual(vm.offers, vm.signed)
        self.assertEqual([r['value_i_budget'] for r in vm._rows('DYN_team')],
                         [10_000_000, 10_000_000])
        self.assertEqual(vm._rows('GAM_procyclist_data'), [])
        self.assertEqual(vm._rows('DYN_news'), [])
        self.assertEqual(vm.posts, [])

    def test_sign_cleanup_requires_same_key_and_owner(self):
        vm = self.vm
        vm.offers.append({'id': 29, 0xA01: 23, 0xA02: 6, 0xA03: 4})
        vm.emit(nego.emit_draft_save, 'K_TOFF')
        vm.emit(nego.emit_draft_save, 'K_TOFF', status=4)
        key = vm.get('K_OFF')
        self.assertEqual([r[0xA03] for r in vm.offers], [4, 4])
        vm.set(K_TEAM=17)
        vm.emit(nego.emit_draft_delete, signed=True)
        self.assertEqual(len(vm.offers), 2)
        vm.set(K_OFF=key, K_TEAM=6)
        vm.emit(nego.emit_draft_delete, signed=True)
        self.assertEqual([r['id'] for r in vm.offers], [29])

    def test_signed_cleanup_skips_missing_or_reassigned_key(self):
        vm = self.vm
        row = {'id': 13, 0xA01: 23, 0xA02: 6, 0xA03: 4}
        for change in ({'id': 77}, {0xA01: 72}, {0xA02: 17}, {0xA03: 9}, {0xA03: 5}):
            with self.subTest(change=change):
                vm.offers[:] = [row | change]
                vm.set(K_OFF=13)
                vm.emit(nego.emit_draft_delete, signed=True)
                self.assertEqual(vm.offers, [row | change])
                self.assertEqual(vm.get('K_OFF'), 0)
                self.assertEqual(vm.synced, 0)

    def test_failed_add_no_write_or_contract_change(self):
        vm = self.vm
        vm.rider.update({0xB05: 48, 0xB8C: 95})
        vm._rows('contracts').extend([{'id': 48, 0x907: 1}, {'id': 95}])
        vm.offers.append({'id': 33, 0xA01: 23, 0xA02: 17, 0xA03: 9})
        before = deepcopy(vm.db)
        for bad_key in (0, -1):
            for action in (nego.ACT_YEARS_OK, nego.ACT_BON_SIGN):
                with self.subTest(key=bad_key, action=action):
                    vm.failed_add[0xAFF] = bad_key
                    vm.set(K_OFF=33, K_SAL=300000, K_BON=35000, K_STEP=0)
                    vm.act(action)
                    self.assertEqual(vm.get('K_OFF'), 0)
                    self.assertEqual(vm.db, before)
                    self.assertEqual(vm.signed, [])
                    self.assertEqual(vm.synced, 0)
                    if action == nego.ACT_BON_SIGN:
                        self.assertEqual(vm.get('K_STEP'), 0)

    def test_failed_count_does_not_create_a_duplicate(self):
        vm = self.vm
        vm.emit(nego.emit_draft_save, 'K_TOFF')
        before = deepcopy(vm.db)
        vm.failed_count = True
        vm.act(nego.ACT_BON_SIGN)
        self.assertEqual(vm.db, before)
        self.assertEqual(vm.signed, [])
        self.assertEqual(vm.get('K_OFF'), 0)

    def test_invalid_contract_readback_stops_before_wage_bonus_and_cleanup(self):
        vm = self.vm
        vm.set(K_SAL=300000, K_BON=35000)
        contracts = [{'id': 74, 0x901: 99, 0x902: 6, 0x907: 1},
                     {'id': 75, 0x901: 23, 0x902: 17, 0x907: 1},
                     {'id': 76, 0x901: 23, 0x902: 6, 0x907: 0}]
        vm._rows('contracts').extend(deepcopy(contracts))
        for key in (0, -1, 74, 75, 76, 404):
            with self.subTest(key=key):
                vm.rider.update({0xB05: 74, 0xB8C: 74})  # foreign rows must be left alone
                vm.sign_contract = lambda offer, key=key: vm.rider.update({0xB05: key})
                vm.offers.clear()
                vm.act(nego.ACT_BON_SIGN)
                self.assertEqual(vm._rows('contracts'), contracts)
                self.assertEqual(vm._rows('DYN_team')[0]['value_i_budget'], 10_000_000)
                self.assertEqual(vm._rows('DYN_news'), [])
                self.assertEqual(vm.offers, [vm.signed[-1]])

    def test_auxiliary_add_failures_do_not_write_invalid_keys(self):
        for table in (0xCBFF, 0x17FF, 0x18FF):
            with self.subTest(table=hex(table)):
                vm = NegoVM(self.ctx, self.blocks)
                vm.set(K_RIDER=23, K_TEAM=6, K_YEARS=2, K_ROLE=4, K_SAL=300000, K_BON=35000)
                vm.failed_add[table] = -1
                vm.act(nego.ACT_BON_SIGN)
                self.assertEqual(len(vm.signed), 1)
                self.assertEqual(vm.offers, [])
                self.assertEqual(vm.get('K_STEP'), 0)
